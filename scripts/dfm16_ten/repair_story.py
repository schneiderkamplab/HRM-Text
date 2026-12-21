"""Direct repairs to inspected drafts, never changing the historical sample."""

import asyncio
from collections import Counter
from pathlib import Path

from dfm12.io import digest, rows
from scripts.dfm16_ten.editor import CHECK, ROOT, immutable_rows
from scripts.dfm16_ten.judge import checks_for, review
from scripts.dfm16_ten.ratings import DIR, results


def packets():
    _, holds = results()
    for line in Path(__file__).with_name("repairs.tsv").read_text().splitlines():
        r, i, *parts = line.split("\t")
        rec = list(rows(DIR / f"key-{r}.jsonl"))[int(i) - 1]
        if rec["id"] not in holds or len(parts) != 4:
            raise ValueError(i)
        yield {
            "id": digest([rec["id"], parts]),
            "parent": rec["id"],
            "language": rec["language"],
            "messages": [
                {"role": k, "content": s}
                for k, s in zip(["user", "assistant"] * 2, parts, strict=True)
            ],
        }


async def main():
    folder = ROOT / "story-repairs"
    folder.mkdir(exist_ok=True)
    data = list(packets())
    immutable_rows(folder / "input.jsonl", data)
    keep = []
    for l in ["da", "en"]:
        items = [
            (p["id"], None, [m["content"] for m in p["messages"]])
            for p in data
            if p["language"] == l
        ]
        votes = [
            await review(folder / l / tag, items, v[l])
            for tag, v in checks_for(l, CHECK).items()
        ]
        keep.extend(
            p
            for p in data
            if p["language"] == l and all(v[p["id"]] == ["accept"] * 2 for v in votes)
        )
    immutable_rows(folder / "accepted.jsonl", keep)
    print(Counter(p["language"] for p in keep))


if __name__ == "__main__":
    asyncio.run(main())

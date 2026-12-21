"""Small English source-bound trial. No synthetic question or evidence in answers."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT

PROMPTS = {
    122: (
        "summary",
        "I missed the start of this story. Can you catch me up in two sentences, including how Mia got the flower?",
    ),
    123: (
        "rewrite",
        "Could you retell this as a postcard from Leo to a friend back home? Keep the events the same.",
    ),
    124: ("qa", "What did the colours turn into when the boy opened the box?"),
    129: (
        "qa",
        "I've got Rita and Kim mixed up. Which one spotted the coin, and what did the other one find?",
    ),
}
PREFIX = "grounded-en-01"


def packets():
    path = ROOT / "en-reserve.jsonl"
    scan = load(ROOT / "en-scan.json")
    if file_hash(path) != scan["reserve_sha256"]:
        raise ValueError("changed reserve")
    for i, row in enumerate(islice(rows(path), max(PROMPTS) + 1)):
        if i not in PROMPTS:
            continue
        if row["family"] in scan["excluded"]:
            raise ValueError("excluded source")
        task, prompt = PROMPTS[i]
        yield {
            "id": f"en-{i}",
            "family": row["family"],
            "language": "en",
            "source": row["text"],
            "task": task,
            "messages": [{"role": "user", "content": prompt + "\n\n" + row["text"]}],
        }


async def main():
    judges.OUT = ROOT / "journal"
    data = list(packets())
    if len(data) != len(PROMPTS):
        raise ValueError("coverage")
    items = [(p["id"], None, p["messages"][0]["content"]) for p in data]
    writer, reviewer = MODELS
    outputs = await execute(
        PREFIX + "-" + writer,
        writer,
        "Respond naturally to the request. Use only the supplied story for facts. Give just the requested answer.",
        items,
        True,
    )
    check = []
    for p in data:
        answer = outputs[p["id"]]
        if not answer:
            p["hold"] = "incomplete"
            continue
        p["messages"].append({"role": "assistant", "content": answer})
        check.append(
            (
                p["id"],
                None,
                {k: p[k] for k in ("language", "source", "task", "messages")},
            )
        )
    immutable_rows(ROOT / (PREFIX + "-packets.jsonl"), data)
    if check:
        await execute(PREFIX + "-by-" + reviewer, reviewer, RULES, check)


if __name__ == "__main__":
    asyncio.run(main())

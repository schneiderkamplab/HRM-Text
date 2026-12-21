"""Preserve edits as deltas against blinded drafts and independently review final texts."""

import asyncio

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_gate import CONTROL
from scripts.dfm16_v13.stories.campaign import BRIEFS
from scripts.dfm16_v13.stories.review import (
    MODELS,
    PROMPTS,
    ROOT,
    drafts,
    exp,
    setup,
    visible,
)

CHECKS = ("copy", "fit")


def build():
    if (
        file_hash(ROOT / "blind.jsonl")
        != "16b41dbab539403d0a2a1813f8afdeee3f69d654ed5d51395b8883a63fb62882"
    ):
        raise ValueError("unrecognized draw")
    data = drafts()
    blind = list(rows(ROOT / "blind.jsonl"))
    if blind != [visible(p) for p in data]:
        raise ValueError("blind mismatch")
    output = []
    for l in ("da", "en"):
        for edit in rows(BRIEFS.with_name(l + ".jsonl")):
            i = edit["index"]
            p = data[i]
            if p["language"] != l or not edit["reason"]:
                raise ValueError("note")
            q, a = p["messages"]
            text = edit["revision"] or a["content"]
            if CONTROL.search(text) or not 20 <= len(words(text)) <= 150:
                raise ValueError(i)
            output.append(
                {
                    "id": digest([p["id"], text]),
                    "family": p["family"],
                    "language": l,
                    "draft": p["id"],
                    "blind_hash": digest(blind[i]),
                    "edited": text != a["content"],
                    "reason": edit["reason"],
                    "messages": [q, {**a, "content": text}],
                }
            )
    if len(output) != len({p["family"] for p in output}) or {
        p["family"] for p in output
    } != {p["family"] for p in data}:
        raise ValueError("family coverage")
    return output


def batch(data):
    return [(p["id"], None, visible(p)) for p in data]


async def main():
    setup()
    data = build()
    immutable_rows(ROOT / "edited.jsonl", data)

    async def judge(m):
        for tag in CHECKS:
            await exp.run("edited-" + tag, m, PROMPTS[tag], batch(data))

    await asyncio.gather(*(judge(m) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())

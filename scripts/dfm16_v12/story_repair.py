"""One mechanical correction of a duplicated source suffix, followed by fresh review."""

import asyncio
import copy
import re

from dfm12.io import digest, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_development import NAME
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT


def append_once(user, text):
    if not text.strip():
        raise ValueError("empty source")
    normal = " ".join(text.split())
    current = " ".join(user.split())
    if normal in current:
        if current.count(normal) != 1 or not current.endswith(normal):
            raise ValueError("ambiguous source repetition")
        user = re.sub(r"(?:\s*Seed:)?\s*$", "", current[: -len(normal)].rstrip())
    if not user.strip():
        raise ValueError("missing instruction")
    return user.rstrip() + "\n\n" + text


def repair(r):
    text = r["text"]
    data = copy.deepcopy(r)
    user = data["messages"][0]
    suffix = "\n\n" + text
    if not user["content"].endswith(suffix):
        raise ValueError("missing appended source")
    user["content"] = append_once(user["content"].removesuffix(suffix), text)
    if user == r["messages"][0]:
        return None
    data["original_sha256"] = digest(r)
    data["correction"] = "single_source"
    return data


async def main():
    judges.OUT = ROOT / "journal"
    changes = []
    for r in rows(ROOT / (NAME + "-packets.jsonl")):
        if r["task"] in ("summary", "rewrite", "qa") and "messages" in r:
            fixed = repair(r)
            if fixed:
                changes.append(fixed)
    if len(changes) != 18:
        raise ValueError("unexpected repair population")
    immutable_rows(ROOT / (NAME + "-single-source.jsonl"), changes)
    items = [
        (
            r["id"],
            None,
            {"task": r["task"], "source": r["text"], "messages": r["messages"]},
        )
        for r in changes
    ]
    await execute(NAME + "-single-source-review", MODELS[0], RULES, items)


if __name__ == "__main__":
    asyncio.run(main())

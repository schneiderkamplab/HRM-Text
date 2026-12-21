"""Matched negative examples. Only three of eight baseline stories are exposed."""

import asyncio

from dfm12.io import rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_voice import MODELS, ROOT, SYSTEM, requests

MODEL = MODELS[1]
EXPOSED = ("en-120", "en-125", "en-126")
PREFIX = "contrast-en-26b"
GUIDE = """This is a new piece for a collection. The previous stories below are examples
to avoid repeating. Do not reuse their characters, names, invented places, distinctive
phrases, punchlines or plot solutions. Keep everything the reader explicitly asks for.
Choose a voice that suits this reader. Do not discuss these instructions or the examples."""


def prompt(stories):
    examples = "\n\n".join(f"<previous>{stories[k]}</previous>" for k in EXPOSED)
    return SYSTEM["en"] + "\n" + GUIDE + "\n" + examples


async def main():
    judges.OUT = ROOT / "journal"
    stories = {r["id"]: r["decision"] for r in rows(ROOT / f"voice-en-{MODEL}.jsonl")}
    items = [(p["id"], None, p["request"]) for p in requests("en")]
    if len(stories) != len(items) or not all(stories.values()):
        raise ValueError("baseline coverage")
    system = prompt(stories)
    immutable(
        ROOT / (PREFIX + "-design.json"),
        {
            "model": MODEL,
            "system": system,
            "exposed": list(EXPOSED),
            "training_ready": False,
        },
    )
    await execute(PREFIX, MODEL, system, items, True)


if __name__ == "__main__":
    asyncio.run(main())

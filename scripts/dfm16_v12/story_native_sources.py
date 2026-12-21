"""Both arbiters screen the original premises independently of the Danish messages."""

import asyncio

from scripts import dfm16_quality_judges as judges
from scripts.dfm16_v12.story_native import MODELS, NAME, ROOT, briefs
from scripts.dfm16_v12.story_pilot import SOURCE, execute


async def main():
    judges.OUT = ROOT / "journal"
    items = [(p["id"], None, p["original"]) for p in briefs()]
    await asyncio.gather(
        *(execute(NAME + "-original-" + m, m, SOURCE, items) for m in MODELS)
    )


if __name__ == "__main__":
    asyncio.run(main())

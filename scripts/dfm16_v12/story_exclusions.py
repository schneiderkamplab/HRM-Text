"""Compact contrast arm. Same requests and exclusions, with no prose examples."""

import asyncio

from scripts import dfm16_quality_judges as judges
from scripts.dfm16_v12.story_contrast import MODEL, ROOT, SYSTEM, execute, requests

PREFIX = "exclusions-en-26b"
GUIDE = """This is a new piece for a collection. Avoid repeating these earlier details:
Mrs Higgins, Martha, Blackwood Manor, floating teacups, a thermos, a broom,
Leo, Sam, limestone, a pool, Barnaby, Brachiosaurus, a geometry room, counting
the sides of shapes, a fern buffet, and the words rhythmic and rhythm.
Keep everything the reader explicitly asks for. Choose a voice that suits this
reader. Do not discuss these instructions or the exclusions."""


async def main():
    judges.OUT = ROOT / "journal"
    items = [(p["id"], None, p["request"]) for p in requests("en")]
    await execute(PREFIX, MODEL, SYSTEM["en"] + "\n" + GUIDE, items, True)


if __name__ == "__main__":
    asyncio.run(main())

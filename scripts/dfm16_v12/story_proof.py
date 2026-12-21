"""Independent source and adaptation reviews for the edited development set."""

import asyncio

from scripts import dfm16_quality_judges as judges
from scripts.dfm16_v12.story_editor import EDITION, MODELS, ROOT, build
from scripts.dfm16_v12.story_pilot import FIDELITY, SOURCE, execute


async def main():
    judges.OUT = ROOT / "journal"
    data = list(build())
    sources = [(r["id"], None, r["original"]) for r in data]
    translated = [
        (r["id"], None, {"original": r["original"], "dansk": r["source"]})
        for r in data
        if r["language"] == "da" and r["source"]
    ]
    for name, prompt, items in (
        ("sources", SOURCE, sources),
        ("fidelity", FIDELITY, translated),
    ):
        await asyncio.gather(
            *(execute(f"{EDITION}-{name}-{m}", m, prompt, items) for m in MODELS)
        )


if __name__ == "__main__":
    asyncio.run(main())

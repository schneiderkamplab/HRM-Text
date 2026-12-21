"""Isolated stochastic writer trial. Keep the first recorded attempts on resume."""

import asyncio

from audit_pipeline import runtime
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_exclusions import GUIDE, MODEL, ROOT, SYSTEM, requests
from scripts.dfm16_v12.story_pilot import Writer

PREFIX = "sampled-en-26b"


class Sampled(Writer):
    temperature = 0.8


async def main():
    judges.OUT = ROOT / f"writer-temperature-{Sampled.temperature}"
    judges.OUT.mkdir(exist_ok=True)
    items = [(p["id"], None, p["request"]) for p in requests("en")]
    adapter = Sampled(MODEL, SYSTEM["en"] + "\n" + GUIDE, lambda: items)
    await runtime.run(adapter, judges.ENDPOINT, 4, signals=False)
    immutable_rows(ROOT / (PREFIX + ".jsonl"), [adapter.last[k] for k, _, _ in items])


if __name__ == "__main__":
    asyncio.run(main())

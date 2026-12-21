"""Repair the inaccurate quotation and auxiliary in the moon answer once."""

import asyncio

from dfm12.io import digest, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_reading import MODELS, PREFIX, ROOT, packets

NAME = PREFIX + "-174-edit"


def repair():
    (p,) = [r for r in rows(ROOT / (PREFIX + "-packets.jsonl")) if r["id"] == "da-174"]
    (source,) = [r for r in packets() if r["id"] == p["id"]]
    if (
        any(p[k] != v for k, v in source.items())
        or "har ikke landet" not in p["messages"][1]["content"]
    ):
        raise ValueError("unexpected prior")
    p["prior_sha256"] = digest(p)
    p["edited"] = True
    p["messages"][1]["content"] = (
        "Kim forestiller sig det. Det står direkte i teksten, at hun »forestillede sig, hvordan hun landede på månen«."
    )
    return p


async def main():
    judges.OUT = ROOT / "journal"
    p = repair()
    immutable_rows(ROOT / (NAME + "-packets.jsonl"), [p])
    items = [
        (
            p["id"],
            None,
            {k: p[k] for k in ("language", "task", "source", "messages", "evidence")},
        )
    ]
    await asyncio.gather(*(execute(NAME + "-by-" + m, m, RULES, items) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())

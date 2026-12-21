"""Fresh Danish seed fidelity trial using only the two Gemma arbiter models."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_pilot import FIDELITY, TRANSLATE, execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT, TASKS

PROMPT = (
    TRANSLATE
    + """
Skriv, som en dansk forfatter ville fortælle historien højt. Brug korte, naturlige
ledsætninger i stedet for engelske sætningskonstruktioner. Tjek især stedord,
ejefald, køn og sammensatte ord. Hvis en gåde eller et ordspil ikke fungerer
på dansk uden at ændre handlingen, skal du kun skrive AFVIS."""
)
NAME = "da-adapt-02"


async def main():
    judges.OUT = ROOT / "journal"
    scan = load(ROOT / "da-scan.json")
    path = ROOT / "da-reserve.jsonl"
    if file_hash(path) != scan["reserve_sha256"]:
        raise ValueError("reserve changed")
    available = (
        r for r in islice(rows(path), 20, None) if r["family"] not in scan["excluded"]
    )
    data = [dict(next(available), task=TASKS[i % 5]) for i in range(20)]
    immutable_rows(ROOT / (NAME + "-sources.jsonl"), data)
    results = await execute(
        NAME, MODELS[1], PROMPT, [(r["family"], None, r["text"]) for r in data], True
    )
    items = [
        (k, None, {"original": r["text"], "dansk": results[k]})
        for r in data
        if results[k := r["family"]] and "AFVIS" not in results[k]
    ]
    await execute(NAME + "-fidelity", MODELS[0], FIDELITY, items)


if __name__ == "__main__":
    asyncio.run(main())

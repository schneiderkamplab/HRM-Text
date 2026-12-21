"""One calibrated editor for prioritization only. No training export."""

import asyncio
import json

from scripts.dfm16_jury.editor import PROMPTS
from scripts.dfm16_jury.sample import OUT, D, read
from scripts.dfm16_ten.judge import exp, immutable, immutable_rows, runtime, verify

MODEL = "gemma-4-31b"


def remaining():
    ids = {
        p["id"]
        for p in read(OUT / "key.jsonl")
        + read(D.parent / "recovery-01/stories/holds.jsonl")
    }
    return [p for p in read(D / "selection.jsonl") if p["id"] not in ids]


def items(data):
    return [
        (
            p["id"],
            None,
            json.dumps([m["content"] for m in p["messages"][:2]], ensure_ascii=False),
        )
        for p in data
    ]


async def main():
    data = remaining()
    for lang in ["da", "en"]:
        folder = OUT / "route" / lang
        folder.mkdir(parents=True, exist_ok=True)
        exp.ROOT = verify.ROOT = folder
        exp.setup()
        batch = items([r for r in data if r["language"] == lang])
        a = exp.judges.Pilot(MODEL, PROMPTS[lang], lambda batch=batch: batch)
        await runtime.run(a, exp.judges.ENDPOINT, 6, signals=False)
        immutable_rows(folder / f"vote-{MODEL}.jsonl", [a.last[k] for k, _, _ in batch])
        pins = {}
        verify.verify_batch("vote", MODEL, PROMPTS[lang], batch, pins)
        immutable(folder / "pins.json", pins)


if __name__ == "__main__":
    asyncio.run(main())

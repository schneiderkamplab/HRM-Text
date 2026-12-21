"""Extra reserve families to compensate for rejection, with fewer stock premises."""

import asyncio
import functools
import operator
import sys

from dfm12.io import rows
from scripts.dfm16_scale import generate as g

PROMPT = (
    g.PROMPT
    + """
Use a different seed detail from the obvious main character. Make the user's request sound casual, not a writing contest prompt. No 'gritty noir', mysterious keys, dusty attics, treasure chests, grandpa in a rocking chair or slow-motion snail races. Avoid generic atmospheric openings. Do not start with 'Write a', 'Skriv en', 'Can you write' or 'Kan du skrive'. Try local places, ordinary objects, jobs, weather or food as concrete details. Avoid distinctive real people. No literal backslash-n sequences.
Output format (replace each placeholder):
[request]
###
[story]
###
[follow-up]
###
[answer]"""
)


def extra(data, lang, start, count):
    return [
        p
        for p in data
        if p["language"] == lang
        and p["author"] == g.MODELS[1]
        and start <= int(p["id"][3:]) < start + 2 * count
    ]


async def main():
    start, da, en = map(int, sys.argv[1:])
    g.w.exp.ROOT = g.ROOT
    g.w.exp.setup()
    g.PROMPT = PROMPT
    data = list(rows(g.ROOT / "seeds.jsonl"))
    batches = [extra(data, l, start, n) for l, n in (("da", da), ("en", en)) if n]
    # Interleave to keep both languages moving.
    selected = sorted(
        functools.reduce(operator.iadd, batches, []), key=lambda p: p["id"][3:]
    )
    if len(selected) != da + en:
        raise ValueError("coverage")
    result = await g.write(g.MODELS[1], selected)
    g.immutable_rows(g.ROOT / f"extra-{start}-{da}-{en}.jsonl", result)


if __name__ == "__main__":
    asyncio.run(main())

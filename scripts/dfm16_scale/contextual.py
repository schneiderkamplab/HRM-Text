"""Fresh reader contexts for registers and situations missed by imperative prompts."""

import asyncio

from dfm12.io import rows
from scripts.dfm16_scale import generate as g
from scripts.dfm16_scale import variety

PROMPT = (
    g.PROMPT
    + """
Start the request in the middle of a real situation. Lead with the reader's purpose, a curious question or a concrete line of fiction they want developed. No opening 'Write', 'Can', 'Could', 'Imagine', 'Give', 'Skriv', 'Prøv', 'Kan', 'Vil', 'Lav' or 'Forestil'. The user's follow-up should sound like the same person. Do not copy the setting from the seed. No proper names, old clocks, keys, noir, mysterious attics, talking squirrels or snail races. Make any dialogue easy to follow. Use real line breaks. Put ### alone on its own line between each of the four turns."""
)
CONTEXTS = [
    "weekend workshop",
    "train ride",
    "school storytelling hour",
    "museum audio tour",
    "street performance",
    "family celebration",
    "a local paper",
    "radio sketch",
    "a neighbourhood group",
    "an illustrated booklet",
    "a language class",
    "seasonal festival",
    "a child's question",
    "an amateur theatre",
    "a rainy afternoon",
    "an elderly relative's birthday",
    "a writing club",
    "a curious dream",
    "an old photo",
    "a joke between friends",
    "a bedtime routine",
    "a camping trip",
    "a holiday memory",
    "a postcard collection",
    "a comic strip",
    "an after-school game",
    "a sports club",
    "a community garden",
    "a conversation in a shop",
    "an unusual gift",
    "a student's drawing",
    "a childhood fear",
    "a library activity",
    "a keepsake",
    "a song lyric someone invented",
    "a lost object",
    "an animal shelter",
    "a puppet show",
    "a cousin who likes puzzles",
    "an overheard sound",
]


def batch(data):
    out = []
    for p in variety.extra(data, "da", 5000, 450) + variety.extra(
        data, "en", 5000, 850
    ):
        j = int(p["family"][:8], 16) % len(CONTEXTS)
        out.append(
            {**p, "form": p["form"] + "\nOptional reader context: " + CONTEXTS[j]}
        )
    return sorted(out, key=lambda p: p["id"][3:])


async def main():
    g.w.exp.ROOT = g.ROOT
    g.w.exp.setup()
    g.PROMPT = PROMPT
    result = await g.write(g.MODELS[1], batch(list(rows(g.ROOT / "seeds.jsonl"))))
    g.immutable_rows(g.ROOT / "contextual.jsonl", result)


if __name__ == "__main__":
    asyncio.run(main())

"""Fresh disjoint families. Run writers and the shared live review queue independently."""

import asyncio
import random
import sys
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts.dfm16_scale import contextual, screen
from scripts.dfm16_scale import generate as g
from scripts.dfm16_story_calibration import immutable_rows

OLD = g.ROOT
ROOT = OLD.parent / "ten-01"
PROMPT = (
    g.PROMPT
    + """
Use the supplied context for inspiration without naming it mechanically. Begin the user request with the indicated first word. Invent a fresh everyday premise tied to the seed. Never mention smells, chipped objects, coffee, stains or rusty things. Vary sentence structure. Avoid stock lead-ins like Write, Can you, Imagine, Give me, Skriv, Kan du, Forestil dig, Prøv. No names, clocks, keys, attics, treasure maps or snail races. Avoid fancy adjectives and melodrama. Keep it natural and concise. Avoid 'som om,' in Danish. No literal backslash-n. Check that the quote or explanation actually establishes the claim. An unknown detail must also be absent from the prompt."""
)


def prepare():
    seen = {p["family"] for p in rows(OLD / "seeds.jsonl")}
    out = []
    for lang in ("da", "en"):
        path = g.w.BASE / f"{lang}-reserve.jsonl"
        if (
            file_hash(path)
            != load(g.w.BASE / "intake.json")["outputs"][path.name]["sha256"]
        ):
            raise ValueError(path)
        seen.update(load(g.w.BASE / f"{lang}-scan.json")["excluded"])
        rng = random.Random("ten01" + lang)
        n = 0
        for r in islice(rows(path), 50000, None):
            if r["family"] in seen:
                continue
            seen.add(r["family"])
            form = rng.choice(list(g.FORMS) + g.EXTRA)
            out.append(
                {
                    "id": f"{lang}-{n:05}",
                    "language": lang,
                    "family": r["family"],
                    "source": r["provenance"],
                    "seed": r["text"],
                    "form": form,
                    "context": rng.choice(contextual.CONTEXTS),
                    "task": rng.choice(list(g.TASKS)),
                    "author": g.MODELS[0 if n % 4 == 0 else 1],
                }
            )
            n += 1
            if n == 54000:
                break
        if n != 54000:
            raise ValueError(n)
    immutable_rows(ROOT / "seeds.jsonl", sorted(out, key=lambda p: p["id"][3:]))


STARTS = {
    "da": [
        "Når",
        "Hvis",
        "Mens",
        "Hvorfor",
        "Hvem",
        "Hvor",
        "Hvordan",
        "Hvornår",
        "Hvad",
        "Hvilken",
        "Mon",
        "Hvordan",
        "Min",
        "Mit",
        "Mine",
        "Vores",
        "Din",
        "Den",
        "Det",
        "De",
        "Jeg",
        "Vi",
        "Du",
        "Han",
        "Hun",
        "I",
        "På",
        "Ved",
        "Under",
        "Efter",
        "Før",
        "Bag",
        "Fra",
        "Til",
        "Sidste",
        "Dengang",
        "Engang",
        "Igen",
        "Pludselig",
        "Ude",
        "Her",
        "Nu",
        "Om",
        "Alle",
        "Ingen",
        "Nogen",
        "To",
        "Tre",
        "Hver",
        "Hele",
        "Kun",
        "Helt",
        "Måske",
        "Selv",
        "For",
        "Gør",
        "Lad",
        "Tænk",
        "Fortæl",
        "Find",
        "Hjælp",
        "Brug",
        "Tag",
        "Forestil",
        "Vis",
        "Byg",
        "Giv",
        "Skriv",
        "Kan",
        "Skal",
        "Vil",
        "Har",
        "Er",
        "Kunne",
        "Må",
        "Ville",
        "Skulle",
        "Endelig",
        "En",
        "Et",
        "Der",
    ],
    "en": [
        "When",
        "If",
        "While",
        "Why",
        "Who",
        "Where",
        "How",
        "What",
        "Which",
        "Suppose",
        "Could",
        "Would",
        "Can",
        "Should",
        "Did",
        "Does",
        "Do",
        "Will",
        "Has",
        "Is",
        "Are",
        "My",
        "Our",
        "Your",
        "Their",
        "His",
        "Her",
        "The",
        "I",
        "We",
        "You",
        "He",
        "She",
        "They",
        "In",
        "On",
        "At",
        "Under",
        "After",
        "Before",
        "Behind",
        "From",
        "For",
        "During",
        "Last",
        "Yesterday",
        "Once",
        "Suddenly",
        "Outside",
        "Here",
        "Now",
        "Everyone",
        "Nobody",
        "Someone",
        "Two",
        "Three",
        "Every",
        "Just",
        "Only",
        "Even",
        "Maybe",
        "So",
        "Make",
        "Let",
        "Think",
        "Tell",
        "Find",
        "Help",
        "Use",
        "Take",
        "Imagine",
        "Show",
        "Build",
        "Give",
        "Write",
        "Try",
        "Turn",
        "Start",
        "Put",
        "Keep",
        "Please",
        "There",
        "An",
        "A",
        "Without",
        "Instead",
        "Somewhere",
        "One",
        "Tonight",
        "Next",
    ],
}


def direction(p):
    choices = STARTS[p["language"]]
    return (
        p["form"]
        + "\nReader context: "
        + p["context"]
        + "\nFirst word of reader request: "
        + choices[int(p["family"][:8], 16) % len(choices)]
    )


def batches(data, start, da, en):
    for i, m in enumerate(g.MODELS):
        for lane in range(1 if i == 0 else 2):
            batch = [
                {**p, "form": direction(p)}
                for p in data
                if p["author"] == m
                and start
                <= int(p["id"][3:])
                < start + (da if p["language"] == "da" else en)
                and (not i or (int(p["id"][3:]) // 4) % 2 == lane)
            ]
            if batch:
                yield m, batch


async def write():
    g.w.exp.ROOT = ROOT
    g.w.exp.setup()
    g.PROMPT = PROMPT
    jobs = list(batches(list(rows(ROOT / "seeds.jsonl")), *map(int, sys.argv[2:])))
    await asyncio.gather(*(g.write(m, b) for m, b in jobs))


if __name__ == "__main__":
    screen.ROOT = ROOT
    if sys.argv[1] == "prepare":
        prepare()
    else:
        asyncio.run(write() if sys.argv[1] == "write" else screen.main())

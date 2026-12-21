"""Small parallel probes. Repeated templates make confidence bounds descriptive only."""

import asyncio

from scipy.stats import binomtest

from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_review import PROMPT
from scripts.dfm16_v12.story_sources import MODELS, ROOT, TASKS

RULES = (
    PROMPT
    + """
First verify the assigned task. A summary must request and provide a summary, not
answer a question about one detail. QA must be fully grounded. A passage describing
a difficulty does not establish that it was the greatest difficulty. Require explicit
support for every comparison. For a viewpoint rewrite preserve who did what.
For creative writing check the requested details and ending. For revision check
each instruction, all retained constraints and the full result of the undo."""
)
NAMES = ("Ada", "Bo", "Liv", "Sam", "Malik", "Ida", "Kim", "Noah")


def probes(lang, i):
    a, b = NAMES[i], NAMES[(i + 3) % 8]
    da = lang == "da"

    def t(en, dk):
        return dk if da else en

    location = t("at the pier", "på molen")
    text = t(
        f"{a} found a key at the pier. {b} recognized it and opened the old boathouse. Inside, they found a canoe.",
        f"{a} fandt en nøgle på molen. {b} genkendte den og låste det gamle bådehus op. Derinde fandt de en kano.",
    )
    title = t("The Key", "Nøglen")
    red = t("a red canoe", "en rød kano")
    canoe = t("a canoe", "en kano")
    changed = text.replace(canoe, red)
    start = t(
        f"Write a three-sentence story about {a} and {b}. Start with a key and end with a canoe.",
        f"Skriv en historie på tre sætninger om {a} og {b}. Begynd med en nøgle og slut med en kano.",
    )
    yield [start], text, text.replace(canoe, t("a bicycle", "en cykel"))
    extra = t(
        f"Give the story the title “{title}”.", f"Giv historien titlen »{title}«."
    )
    yield (
        [
            start,
            text,
            t("Make the canoe red.", "Gør kanoen rød."),
            changed,
            extra,
            title + "\n\n" + changed,
            t("Undo just the colour change.", "Fortryd kun farveændringen."),
        ],
        title + "\n\n" + text,
        text,
    )
    summary = t(
        f"{a} found the key that {b} used to open the boathouse where they discovered a canoe.",
        f"{a} fandt nøglen, som {b} brugte til at åbne bådehuset, hvor de fandt en kano.",
    )
    yield (
        [
            t("Summarize in one sentence.", "Giv et resumé på én sætning.")
            + "\n\n"
            + text
        ],
        summary,
        summary.replace(b + " ", a + " "),
    )
    first = text.replace(a + " ", t("I ", "Jeg "), 1).replace(
        t("they found", "fandt de"), t("we found", "fandt vi")
    )
    yield (
        [
            t(
                f"Retell in the first person as {a}.",
                f"Genfortæl i jegform med {a} som fortæller.",
            )
            + "\n\n"
            + text
        ],
        first,
        text,
    )
    yield (
        [t("Where was the key found?", "Hvor blev nøglen fundet?") + "\n\n" + text],
        location.capitalize() + ".",
        t("In the canoe.", "I kanoen."),
    )


def controls(lang):
    result = []
    for i in range(8):
        for task, (prefix, clean, bad) in zip(TASKS, probes(lang, i), strict=True):
            if clean == bad:
                raise ValueError("ineffective control")
            for label, answer in [("accept", clean), ("reject", bad)]:
                messages = [
                    {"role": "assistant" if j % 2 else "user", "content": s}
                    for j, s in enumerate([*prefix, answer])
                ]
                result.append(
                    (
                        f"{lang}-{i}-{task}-{label}",
                        label,
                        {"language": lang, "task": task, "messages": messages},
                    )
                )
    return result


def rates(items, votes):
    result = {}
    for expected in ("reject", "accept"):
        keys = [key for key, label, _ in items if label == expected]
        k = sum(votes[key] != expected for key in keys)
        interval = binomtest(k, len(keys)).proportion_ci(method="exact")
        result[expected] = {
            "errors": k,
            "total": len(keys),
            "rate": k / len(keys),
            "ci95": list(interval),
        }
    return result


async def run(lang):
    items = controls(lang)
    immutable_rows(ROOT / f"probes-{lang}.jsonl", list(map(list, items)))
    results = await asyncio.gather(
        *(
            execute(f"probes-{lang}-{alias}", model, RULES, items)
            for alias, model in zip(MODELS, judges.MODELS[:2], strict=True)
        )
    )
    if any(v not in ("accept", "reject") for r in results for v in r.values()):
        raise ValueError("invalid review")
    policies = dict(zip(MODELS, results, strict=True))
    for i, m in enumerate(MODELS):
        policies["without-" + m] = {
            k: "accept"
            if all(r[k] == "accept" for j, r in enumerate(results) if i != j)
            else "reject"
            for k, _, _ in items
        }
    immutable(
        ROOT / f"gemma-probe-rates-{lang}.json",
        {m: rates(items, v) for m, v in policies.items()},
    )


async def main():
    judges.OUT = ROOT / "journal"
    await asyncio.gather(run("en"), run("da"))


if __name__ == "__main__":
    asyncio.run(main())

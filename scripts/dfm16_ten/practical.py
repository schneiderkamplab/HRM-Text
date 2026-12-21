"""Generate reader wording for precomputed state transitions, then review the actual dialogue."""

import asyncio
import json
import random
import re
from collections import Counter
from datetime import date, timedelta

from dfm12.io import digest
from scripts.dfm16_scale import gaps
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_ten.judge import ROOT, review
from scripts.dfm16_v13.expansion import collection as c

DIR = ROOT / "practical"
WRITE = """Write ONLY two natural short messages from the same user, separated by a line containing ###. No assistant answers or labels. Use idiomatic Danish for da and English for en. Put the facts into an everyday setting. Vary syntax. First message: include the initial facts and explicitly ask for the specified format. Second message: change only the indicated fact, asking for an updated answer in the same format. Make all details unambiguous. Never give the result. For dates use calendar days relative to the original event, not business days. For JSON include the key names exactly, and request null for unknowns. For time use 24 hour HH:MM and specify the duration. Never mention this specification."""
TOPICS = [
    "concert",
    "library",
    "aquarium",
    "cafeteria",
    "garden",
    "summer camp",
    "bike shop",
    "workshop",
    "rehearsal",
    "museum",
    "rowing club",
    "class trip",
    "birthday",
    "ferry",
    "cinema",
    "bakery",
    "nursery",
    "conference",
    "football match",
    "wedding",
    "repair shop",
    "office",
    "book club",
    "college",
    "swimming pool",
    "food bank",
    "station",
    "sports hall",
    "picnic",
    "theatre",
]
KEYS = {
    "da": [
        "borde stole",
        "børn voksne",
        "poser kasser",
        "kopper tallerkener",
        "røde blå",
        "billetter gæster",
        "frivillige ansatte",
        "bøger blade",
        "cykler hjelme",
        "små store",
        "bænke borde",
        "æbler pærer",
        "skåle glas",
        "trænere spillere",
        "telte soveposer",
        "hunde katte",
        "jakker sko",
        "penne blokke",
        "pladser venteliste",
        "te kaffe",
    ],
    "en": [
        "tables chairs",
        "children adults",
        "bags boxes",
        "cups plates",
        "red blue",
        "tickets visitors",
        "volunteers staff",
        "books magazines",
        "bikes helmets",
        "small large",
        "benches tables",
        "apples pears",
        "bowls glasses",
        "coaches players",
        "tents blankets",
        "dogs cats",
        "coats shoes",
        "pens pads",
        "seats waitlist",
        "tea coffee",
    ],
}


def tasks():
    rng = random.Random(51739)
    for lang in KEYS:
        for i in range(120):
            topic = TOPICS[i % len(TOPICS)]
            day = date(2027 + i % 4, rng.randint(1, 12), rng.choice([1, 2, 26, 27, 28]))
            x, y = rng.sample([*range(-12, -1), *range(2, 13)], 2)
            yield (
                lang,
                "calendar",
                f"{topic}. Event on {day}. Find date at offset {x:+d} days from event. Revised offset {y:+d} days from same event. Only YYYY-MM-DD.",
                [(day + timedelta(days=n)).isoformat() for n in (x, y)],
            )
            start = rng.randint(360, 1100)
            a, b = rng.sample(range(15, 165, 5), 2)

            def fmt(n):
                return f"{n // 60:02}:{n % 60:02}"

            yield (
                lang,
                "time",
                f"{topic}. Start {fmt(start)}, lasts {a} minutes. Duration corrected to {b} minutes. Ask for end time only.",
                [fmt(start + n) for n in (a, b)],
            )
            k, j = KEYS[lang][i % 20].split()
            old = {k: rng.randint(2, 85), j: [None, 0, rng.randint(2, 40)][i // 20 % 3]}
            new = old.copy()
            if i < 60:
                new[j] = rng.randint(41, 63)
            else:
                new[k] -= 2

            def encode(v):
                return json.dumps(v, ensure_ascii=False)

            yield (
                lang,
                "structured",
                f"Count {k} and {j}. Initial facts {encode(old)}. "
                + (
                    f"Updated total for {j} is {new[j]}."
                    if i < 60
                    else f"Remove two {k}."
                )
                + " Only JSON object.",
                [encode(old), encode(new)],
            )


async def main():
    specs = {digest([l, t, s]): (l, t, s, answers) for l, t, s, answers in tasks()}
    items = [(k, None, l + " " + s) for k, (l, t, s, _) in specs.items()]
    words = await review(DIR / "writing", items, WRITE, True)
    data = []
    starts = Counter()
    for i, (k, (lang, t, s, answers)) in enumerate(specs.items()):
        for m in (i % 2, 1 - i % 2):
            raw = words[k][m] or ""
            parts = re.split(r"(?m)^\s*###\s*$", raw)
            if len(parts) != 2:
                continue
            q, f = [v.strip() for v in parts]
            if (
                min(len(q), len(f)) < 10
                or c.CONTROL.search(raw)
                or re.search(
                    r"(?im)^(user|assistant|bruger|message|1|2)[:.)]|<\||###.+", raw
                )
            ):
                continue
            if t == "structured" and any(
                field not in q for field in json.loads(answers[0])
            ):
                continue
            prefix = tuple(c.words(q)[:5])
            if starts[prefix] >= 3:
                continue
            starts[prefix] += 1
            data.append(
                c.record(
                    lang,
                    t,
                    k,
                    "update",
                    [q, answers[0], f, answers[1]],
                    author=gaps.MODELS[m],
                    spec=s,
                )
            )
            break
    immutable_rows(DIR / "drafts.jsonl", data)
    votes = await review(
        DIR / "review",
        c.batch(data),
        gaps.PROMPT
        + " Also check time arithmetic, exact format, and whether the follow-up unambiguously updates the original facts.",
    )
    keep = [p for p in data if votes[p["id"]] == ["accept"] * 2]
    print(len(specs), len(data), Counter((p["language"], p["group"]) for p in keep))
    gaps.export(keep, DIR, "practical", {"votes": digest(votes)})


if __name__ == "__main__":
    asyncio.run(main())

"""Generate source-led editorial candidates. These are quarantined pending qualification."""

import asyncio
import random
import re
import sys

from audit_pipeline import runtime
from dfm12.io import digest, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_ten.anchored import ASK, CHECK, CONTEXTS, PROMPTS, TEST, c
from scripts.dfm16_ten.stories import ROOT, g, screen

DIR = ROOT / "growth"
PROMPT = {
    l: s
    + (
        "\nHistorien skal have en tydelig slutning, ikke bare stoppe midt i noget spændende. Ingen låneord fra engelsk. Undgå sætninger om din datter. Giv personerne andre navne end i oplægget, eller undlad navne. Brug kun ét afsnit til historien."
        if l == "da"
        else "\nResolve the central action before the final sentence. Do not mention your daughter. Change character names or avoid names. Use one paragraph for the story."
    )
    for l, s in PROMPTS.items()
}
RUBRICS = {"language": TEST, "fit": CHECK}


def seeds():
    return [
        p
        for p in rows(ROOT / "seeds.jsonl")
        if 6000 <= int(p["id"][3:]) < (29000 if p["language"] == "da" else 26500)
    ]


def jobs(data):
    for l in ["da", "en"]:
        for m in g.MODELS:
            batch = [
                (
                    p["id"],
                    None,
                    CONTEXTS[int(p["family"][:4], 16) % len(CONTEXTS)]
                    + "\n"
                    + p["seed"],
                )
                for p in data
                if p["language"] == l and p["author"] == m
            ]
            yield m, PROMPT[l], batch


async def write():
    g.w.exp.ROOT = DIR
    g.w.exp.setup()
    data = seeds()
    immutable_rows(DIR / "seeds.jsonl", data)

    async def one(m, prompt, b):
        a = g.w.exp.Creative(m, prompt, lambda: b)
        await runtime.run(
            a, g.w.exp.judges.ENDPOINT, 18 if m == g.MODELS[0] else 30, signals=False
        )

    await asyncio.gather(*(one(*args) for args in jobs(data)))


def parse(p, r):
    raw = r["decision"] or ""
    l = p["language"]
    if (
        r["model"] != p["author"]
        or len(raw) > 3400
        or re.search(
            r'(?im)^(?:\d[.)] |user:|story:|title:|titel:|bruger:|assistant:|#{1,2} )|<\||�|\\n|\*\*|[!?]"\.',
            raw,
        )
    ):
        return
    if l == "da" and re.search(
        r"(?i)\b(?:logged|hootede|tystede|somehow|som om,|pludseligt nok|sejnen|tørvej)\b",
        raw,
    ):
        return
    parts = [v.strip() for v in re.split(r"(?m)^\s*###\s*$", raw)]
    if len(parts) != 3 or any(not v or c.CONTROL.search(v) for v in parts):
        return
    s, t, q = parts
    t = t.strip('“”"»«')
    if (
        not 35 <= len(s.split()) <= 112
        or not 1 <= len(t.split()) <= 7
        or "\n" in t
        or c.grams(s, 6) & c.grams(PROMPT[l], 6)
    ):
        return
    if len(set(c.words(s))) / len(c.words(s)) < 0.55:
        return
    rng = random.Random(p["family"])
    opening = re.match(r"^([^.!?\n]{15,115}[.!?])\s+(.+)$", s, re.DOTALL)
    kinds = ASK[l]
    style = rng.randrange(4)
    if (
        style == 0
        and opening
        and len(opening[2].split()) >= 30
        and not re.search('[“”"»«]', opening[1])
    ):
        q = rng.choice(kinds[1]) + "\n\n" + opening[1]
        s = opening[2]
        task = "continuation"
    elif (
        style in [0, 1]
        or not 6 <= len(q.split()) <= 42
        or re.search(
            r"(?i)\b(?:polish|edit|summari[sz]e|one.sentence|exact sentence|oversæt|omskriv|resum[eé]|citat|ret denne|ligesom|like the|this story|denne tekst)\b",
            q,
        )
    ):
        q = rng.choice(kinds[2]).format(t)
        task = "title-to-story"
    else:
        task = "premise"
    follow = rng.choice(["quote", "cite", "title", "title", "cut"])
    if task == "title-to-story" and follow == "title":
        follow = "quote"
    if follow == "title":
        f = rng.choice(kinds[0])
        if "par ord" in f and len(t.split()) > 3:
            f = kinds[0][0]
        a = t
    else:
        spans = [
            a.strip()
            for a in re.split(r"(?<=[.!?])\s+", s)
            if 6 <= len(a.split()) <= 23
            and not re.search('[“”"»«]', a)
            and a[-1] in ".!?"
        ]
        if not spans:
            return
        a = rng.choice(spans)
        hint = " ".join(a.split()[:3])
        if s.count(hint) != 1:
            return
        if follow == "cut" and s.count(a) == 1 and "\n" not in s:
            f = rng.choice(
                [
                    "Fjern sætningen, der starter med »{}«, og gengiv resten ordret.",
                    "Lad os prøve uden sætningen, der begynder med »{}«. Skriv resten uændret.",
                ]
                if l == "da"
                else [
                    "Remove the sentence beginning “{}” and give me the rest verbatim.",
                    "Let’s try it without the sentence starting “{}”. Keep everything else exactly as it is.",
                ]
            ).format(hint)
            a = s.replace(a, "").replace("  ", " ").strip()
        else:
            if follow == "cite":
                hint = " ".join(a.split()[2:5])
                if s.count(hint) != 1:
                    return
                f = rng.choice(
                    [
                        "Citér den sætning, hvor der står »{}«.",
                        "Jeg leder efter ordene »{}«. Hvad står der i hele sætningen?",
                        "Hvilken sætning indeholder »{}«?",
                    ]
                    if l == "da"
                    else [
                        "Quote the sentence containing “{}”.",
                        "I remember the words “{}”. How did the whole sentence go?",
                        "Which sentence includes “{}”?",
                    ]
                ).format(hint)
            else:
                follow = "quote"
                f = rng.choice(
                    [
                        "Hvordan lyder hele sætningen, der begynder med »{}«?",
                        "Jeg vil citere det sted, hvor du skriver »{}«. Giv mig kun den sætning.",
                        "Kan du gengive hele sætningen, der starter med »{}«?",
                    ]
                    if l == "da"
                    else [
                        "What was the whole sentence beginning “{}”?",
                        "I want to quote the part starting “{}”. Give me just that sentence.",
                        "Can you repeat the full sentence that starts with “{}”?",
                    ]
                ).format(hint)
    return c.record(
        l,
        "story",
        p["family"],
        follow,
        [q, s, f, a],
        author=p["author"],
        source=p["source"],
        seed_id=p["id"],
        form=task,
        seed_sha=digest(p["seed"]),
    )


def setup():
    screen.ROOT = DIR
    screen.parse = parse
    screen.RUBRICS = RUBRICS


if __name__ == "__main__":
    setup()
    asyncio.run(write() if sys.argv[1] == "write" else screen.main())
